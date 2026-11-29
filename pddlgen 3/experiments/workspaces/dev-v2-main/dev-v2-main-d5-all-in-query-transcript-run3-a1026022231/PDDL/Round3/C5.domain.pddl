(define (domain blocksworld-crane-c5)
  (:requirements :strips :typing :negative-preconditions)
  (:types block crane table - object)
  (:predicates
    (clear ?x - block)
    (flagged ?t - table)
    (handempty ?c - crane)
    (heavy ?b - block)
    (heavy-capable ?c - crane)
    (marked ?b - block)
    (on ?b1 - block ?b2 - block)
    (ontable ?b - block ?t - table)
    (sealed ?b - block)
    (table-full ?t - table)
    (holding ?c - crane ?b - block)
  )

  (:action pickup-light-from-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (ontable ?b ?t) (clear ?b) (not (heavy ?b)) (not (flagged ?t)))
    :effect (and (not (ontable ?b ?t)) (not (clear ?b)) (not (handempty ?c)) (holding ?c ?b) (not (table-full ?t)))
  )

  (:action pickup-heavy-from-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (ontable ?b ?t) (clear ?b) (heavy ?b) (heavy-capable ?c) (not (flagged ?t)))
    :effect (and (not (ontable ?b ?t)) (not (clear ?b)) (not (handempty ?c)) (holding ?c ?b) (not (table-full ?t)))
  )

  (:action putdown-to-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (holding ?c ?b) (not (table-full ?t)) (not (flagged ?t)))
    :effect (and (not (holding ?c ?b)) (handempty ?c) (ontable ?b ?t) (clear ?b) (table-full ?t))
  )

  (:action unstack-light
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (handempty ?c) (on ?b ?under) (clear ?b) (not (heavy ?b)))
    :effect (and (not (on ?b ?under)) (not (clear ?b)) (not (handempty ?c)) (holding ?c ?b) (clear ?under))
  )

  (:action unstack-heavy
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (handempty ?c) (on ?b ?under) (clear ?b) (heavy ?b) (heavy-capable ?c))
    :effect (and (not (on ?b ?under)) (not (clear ?b)) (not (handempty ?c)) (holding ?c ?b) (clear ?under))
  )

  (:action stack-light
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (holding ?c ?b) (not (heavy ?b)) (clear ?under) (not (marked ?under)) (not (sealed ?b)))
    :effect (and (not (holding ?c ?b)) (handempty ?c) (on ?b ?under) (clear ?b) (not (clear ?under)))
  )

  (:action stack-heavy
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (holding ?c ?b) (heavy ?b) (heavy-capable ?c) (heavy ?under) (clear ?under) (not (marked ?under)) (not (sealed ?b)))
    :effect (and (not (holding ?c ?b)) (handempty ?c) (on ?b ?under) (clear ?b) (not (clear ?under)))
  )
)
