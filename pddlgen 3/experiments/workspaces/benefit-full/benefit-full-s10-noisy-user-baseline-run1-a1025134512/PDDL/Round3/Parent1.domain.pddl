(define (domain blocksworld-c5)
  (:requirements :strips :typing :negative-preconditions)
  (:types block crane table - object)
  (:predicates
    (clear ?x - block)
    (flagged ?x - table)
    (handempty ?x - crane)
    (heavy ?x - block)
    (heavy-capable ?x - crane)
    (marked ?x - block)
    (on ?x1 - block ?x2 - block)
    (ontable ?x1 - block ?x2 - table)
    (sealed ?x - object)
    (table-full ?x - table)
    (holding ?c - crane ?b - block)
  )

  (:action pickup-table-capable
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (heavy-capable ?c) (clear ?b) (ontable ?b ?t) (not (flagged ?t)) (not (sealed ?b)) (not (sealed ?t)))
    :effect (and (holding ?c ?b) (not (handempty ?c)) (not (clear ?b)) (not (ontable ?b ?t)) (not (table-full ?t)))
  )

  (:action pickup-table-incapable
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (not (heavy ?b)) (clear ?b) (ontable ?b ?t) (not (flagged ?t)) (not (sealed ?b)) (not (sealed ?t)))
    :effect (and (holding ?c ?b) (not (handempty ?c)) (not (clear ?b)) (not (ontable ?b ?t)) (not (table-full ?t)))
  )

  (:action unstack-capable
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (handempty ?c) (heavy-capable ?c) (clear ?b) (on ?b ?under) (not (sealed ?b)))
    :effect (and (holding ?c ?b) (not (handempty ?c)) (not (clear ?b)) (not (on ?b ?under)) (clear ?under))
  )

  (:action unstack-incapable
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (handempty ?c) (not (heavy ?b)) (clear ?b) (on ?b ?under) (not (sealed ?b)))
    :effect (and (holding ?c ?b) (not (handempty ?c)) (not (clear ?b)) (not (on ?b ?under)) (clear ?under))
  )

  (:action putdown-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (holding ?c ?b) (not (flagged ?t)) (not (table-full ?t)) (not (sealed ?t)))
    :effect (and (handempty ?c) (clear ?b) (ontable ?b ?t) (table-full ?t) (not (holding ?c ?b)))
  )

  (:action stack
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (holding ?c ?b) (clear ?under) (not (marked ?under)) (not (sealed ?under)))
    :effect (and (handempty ?c) (clear ?b) (on ?b ?under) (not (clear ?under)) (not (holding ?c ?b)))
  )
)
