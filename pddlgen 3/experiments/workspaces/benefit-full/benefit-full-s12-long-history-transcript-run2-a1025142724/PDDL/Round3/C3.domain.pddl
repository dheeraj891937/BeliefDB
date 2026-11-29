(define (domain crane-c3)
  (:requirements :strips :typing :negative-preconditions)
  (:types block table crane - object)
  (:predicates
    (clear ?x - block)
    (flagged ?x - object)
    (handempty ?x - crane)
    (heavy ?x - block)
    (heavy-capable ?x - crane)
    (marked ?x - block)
    (on ?x - block ?y - block)
    (ontable ?x - block ?y - table)
    (sealed ?x - block)
    (table-full ?x - table)
    (holding ?c - crane ?b - block)
  )

  (:action pick-up-light
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (ontable ?b ?t) (clear ?b) (not (heavy ?b)) (not (flagged ?b)) (not (flagged ?t)))
    :effect (and (not (handempty ?c)) (holding ?c ?b) (not (ontable ?b ?t)) (not (table-full ?t)))
  )

  (:action pick-up-heavy
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (ontable ?b ?t) (clear ?b) (heavy ?b) (heavy-capable ?c) (not (flagged ?b)) (not (flagged ?t)))
    :effect (and (not (handempty ?c)) (holding ?c ?b) (not (ontable ?b ?t)) (not (table-full ?t)))
  )

  (:action put-down
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (holding ?c ?b) (not (table-full ?t)) (not (flagged ?b)) (not (flagged ?t)))
    :effect (and (handempty ?c) (not (holding ?c ?b)) (ontable ?b ?t) (table-full ?t))
  )

  (:action stack
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (holding ?c ?b) (clear ?under) (not (marked ?under)) (not (sealed ?b)) (not (flagged ?b)))
    :effect (and (handempty ?c) (not (holding ?c ?b)) (on ?b ?under) (not (clear ?under)))
  )

  (:action unstack-light
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (handempty ?c) (on ?b ?under) (clear ?b) (not (heavy ?b)) (not (flagged ?b)))
    :effect (and (not (handempty ?c)) (holding ?c ?b) (not (on ?b ?under)) (clear ?under))
  )

  (:action unstack-heavy
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (handempty ?c) (on ?b ?under) (clear ?b) (heavy ?b) (heavy-capable ?c) (not (flagged ?b)))
    :effect (and (not (handempty ?c)) (holding ?c ?b) (not (on ?b ?under)) (clear ?under))
  )
)
