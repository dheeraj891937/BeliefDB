(define (domain blocksworld-c5)
  (:requirements :strips :typing :negative-preconditions)
  (:types block crane table - object)
  (:predicates
    (clear ?x1)
    (flagged ?x1)
    (handempty ?x1)
    (heavy ?x1)
    (heavy-capable ?x1)
    (marked ?x1)
    (on ?x1 ?x2)
    (ontable ?x1 ?x2)
    (sealed ?x1)
    (table-full ?x1)
    (holding ?c - crane ?b - block)
  )

  (:action pick-up-table-light
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (clear ?b) (ontable ?b ?t) (not (flagged ?t)) (not (heavy ?b)))
    :effect (and (not (handempty ?c)) (holding ?c ?b) (not (clear ?b)) (not (ontable ?b ?t)) (not (table-full ?t)))
  )

  (:action pick-up-table-heavy
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (heavy-capable ?c) (clear ?b) (ontable ?b ?t) (not (flagged ?t)) (heavy ?b))
    :effect (and (not (handempty ?c)) (holding ?c ?b) (not (clear ?b)) (not (ontable ?b ?t)) (not (table-full ?t)))
  )

  (:action put-down-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (holding ?c ?b) (not (flagged ?t)) (not (table-full ?t)))
    :effect (and (handempty ?c) (not (holding ?c ?b)) (clear ?b) (ontable ?b ?t) (table-full ?t))
  )

  (:action unstack-light
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (handempty ?c) (clear ?b) (on ?b ?under) (not (heavy ?b)))
    :effect (and (not (handempty ?c)) (holding ?c ?b) (not (clear ?b)) (not (on ?b ?under)) (clear ?under))
  )

  (:action unstack-heavy
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (handempty ?c) (heavy-capable ?c) (clear ?b) (on ?b ?under) (heavy ?b))
    :effect (and (not (handempty ?c)) (holding ?c ?b) (not (clear ?b)) (not (on ?b ?under)) (clear ?under))
  )

  (:action stack-light
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (holding ?c ?b) (clear ?under) (not (marked ?under)) (not (sealed ?b)) (not (heavy ?b)))
    :effect (and (handempty ?c) (not (holding ?c ?b)) (clear ?b) (on ?b ?under) (not (clear ?under)))
  )

  (:action stack-heavy
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (holding ?c ?b) (heavy-capable ?c) (clear ?under) (not (marked ?under)) (not (sealed ?under)) (not (sealed ?b)) (heavy ?b))
    :effect (and (handempty ?c) (not (holding ?c ?b)) (clear ?b) (on ?b ?under) (not (clear ?under)))
  )
)
